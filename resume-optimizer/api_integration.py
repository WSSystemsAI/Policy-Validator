# api_integration.py - Multi-Provider AI Integration
# Supports: Ollama (local), OpenAI, Anthropic Claude
# Allows selling service without requiring clients to have Ollama

import os
import json
import re
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any

# Try to import optional dependencies
try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False


class AIProvider(ABC):
    """Abstract base class for AI providers."""

    @abstractmethod
    def generate(self, prompt: str, max_tokens: int = 2000) -> str:
        """Generate a response from the AI model."""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if this provider is available and configured."""
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the provider name."""
        pass


class OllamaProvider(AIProvider):
    """Local Ollama provider - free, private, no API key needed."""

    def __init__(self, model: str = "qwen2.5:7b"):
        self.model = model

    @property
    def name(self) -> str:
        return f"Ollama ({self.model})"

    def is_available(self) -> bool:
        if not OLLAMA_AVAILABLE:
            return False
        try:
            ollama.list()
            return True
        except Exception:
            return False

    def generate(self, prompt: str, max_tokens: int = 2000) -> str:
        response = ollama.generate(
            model=self.model,
            prompt=prompt,
            options={
                "temperature": 0.2,
                "num_predict": max_tokens,
                "top_p": 0.9
            }
        )
        result = response.get('response', '')
        if hasattr(response, 'response'):
            result = response.response
        return result.strip()


class OpenAIProvider(AIProvider):
    """OpenAI GPT provider - requires API key."""

    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4o-mini"):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self._client = None

    @property
    def name(self) -> str:
        return f"OpenAI ({self.model})"

    def is_available(self) -> bool:
        return OPENAI_AVAILABLE and bool(self.api_key)

    def _get_client(self):
        if self._client is None:
            self._client = openai.OpenAI(api_key=self.api_key)
        return self._client

    def generate(self, prompt: str, max_tokens: int = 2000) -> str:
        client = self._get_client()
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are an expert ATS resume optimizer. Always respond with valid JSON only."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=max_tokens,
            temperature=0.2
        )
        return response.choices[0].message.content.strip()


class AnthropicProvider(AIProvider):
    """Anthropic Claude provider - requires API key."""

    def __init__(self, api_key: Optional[str] = None, model: str = "claude-3-haiku-20240307"):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self.model = model
        self._client = None

    @property
    def name(self) -> str:
        return f"Claude ({self.model})"

    def is_available(self) -> bool:
        return ANTHROPIC_AVAILABLE and bool(self.api_key)

    def _get_client(self):
        if self._client is None:
            self._client = anthropic.Anthropic(api_key=self.api_key)
        return self._client

    def generate(self, prompt: str, max_tokens: int = 2000) -> str:
        client = self._get_client()
        response = client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        return response.content[0].text.strip()


class AIManager:
    """
    Manages multiple AI providers with automatic fallback.
    Use this class to make your service work regardless of provider.
    """

    def __init__(self):
        self.providers: Dict[str, AIProvider] = {}
        self._initialize_providers()

    def _initialize_providers(self):
        """Initialize all available providers."""
        # Priority order: Ollama (free) > OpenAI > Anthropic
        self.providers['ollama'] = OllamaProvider()
        self.providers['openai'] = OpenAIProvider()
        self.providers['anthropic'] = AnthropicProvider()

    def get_available_providers(self) -> list:
        """Return list of available provider names."""
        return [name for name, provider in self.providers.items() if provider.is_available()]

    def set_api_key(self, provider: str, api_key: str):
        """Set API key for a specific provider."""
        if provider == 'openai':
            self.providers['openai'] = OpenAIProvider(api_key=api_key)
        elif provider == 'anthropic':
            self.providers['anthropic'] = AnthropicProvider(api_key=api_key)

    def set_ollama_model(self, model: str):
        """Set the Ollama model to use."""
        self.providers['ollama'] = OllamaProvider(model=model)

    def generate(self, prompt: str, preferred_provider: Optional[str] = None,
                max_tokens: int = 2000) -> tuple:
        """
        Generate response using available provider.

        Args:
            prompt: The prompt to send
            preferred_provider: Optionally specify which provider to use
            max_tokens: Maximum tokens in response

        Returns:
            Tuple of (response_text, provider_name)

        Raises:
            RuntimeError if no providers are available
        """
        # Try preferred provider first
        if preferred_provider and preferred_provider in self.providers:
            provider = self.providers[preferred_provider]
            if provider.is_available():
                return provider.generate(prompt, max_tokens), provider.name

        # Try providers in order
        for name in ['ollama', 'openai', 'anthropic']:
            provider = self.providers[name]
            if provider.is_available():
                try:
                    response = provider.generate(prompt, max_tokens)
                    return response, provider.name
                except Exception as e:
                    print(f"Provider {name} failed: {e}")
                    continue

        raise RuntimeError(
            "No AI providers available. Either:\n"
            "1. Start Ollama locally, or\n"
            "2. Set OPENAI_API_KEY environment variable, or\n"
            "3. Set ANTHROPIC_API_KEY environment variable"
        )


def parse_json_response(text: str) -> dict:
    """Robustly parse JSON from AI response."""
    # Remove markdown code blocks
    text = re.sub(r'```json\s*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'```\s*', '', text)
    text = text.strip()

    # Try direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Find JSON object
    start = text.find('{')
    end = text.rfind('}')
    if start != -1 and end > start:
        try:
            return json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            # Fix common issues
            fixed = text[start:end + 1]
            fixed = re.sub(r',\s*}', '}', fixed)
            fixed = re.sub(r',\s*]', ']', fixed)
            return json.loads(fixed)

    raise ValueError(f"Could not parse JSON from response: {text[:200]}...")


# Prompts for resume analysis
ANALYSIS_PROMPT = """Analyze resume vs job. Return JSON only.

JOB: {job_desc}

RESUME: {resume_text}

Return this exact JSON structure:
{{"match_score":75,"matched_keywords":["kw1","kw2","kw3","kw4","kw5"],"missing_keywords":["kw1","kw2","kw3","kw4","kw5","kw6","kw7","kw8"],"strength_areas":["strength1","strength2"],"gap_areas":["gap1","gap2"],"ats_issues":[],"summary":"2 sentence assessment"}}

JSON:"""

OPTIMIZATION_PROMPT = """Optimize resume for this job. Return JSON only.

JOB: {job_desc}

RESUME: {resume_text}

ADD KEYWORDS: {missing_keywords}

Return JSON:
{{"professional_summary":"3 sentence summary","optimized_experience":[{{"original":"old text","optimized":"new text with metrics","keywords_added":["kw1"]}}],"skills_section":{{"technical":["skill1","skill2"],"soft_skills":["skill1"],"tools":["tool1"]}},"additional_suggestions":["tip1","tip2"]}}

Rules: Use action verbs, add metrics (X%, $X), include missing keywords naturally. Give 4-6 optimized bullets.

JSON:"""


class ResumeOptimizer:
    """
    High-level resume optimization service.
    Use this class to build your service/API.
    """

    def __init__(self, api_key: Optional[str] = None, provider: str = 'auto'):
        """
        Initialize the optimizer.

        Args:
            api_key: Optional API key (for OpenAI or Anthropic)
            provider: 'auto', 'ollama', 'openai', or 'anthropic'
        """
        self.ai = AIManager()
        if api_key:
            # Auto-detect which provider based on key format
            if api_key.startswith('sk-'):
                self.ai.set_api_key('openai', api_key)
            else:
                self.ai.set_api_key('anthropic', api_key)
        self.preferred_provider = None if provider == 'auto' else provider

    def analyze_resume(self, resume_text: str, job_description: str) -> dict:
        """
        Analyze a resume against a job description.

        Returns dict with: match_score, matched_keywords, missing_keywords,
                         strength_areas, gap_areas, ats_issues, summary
        """
        prompt = ANALYSIS_PROMPT.format(
            job_desc=job_description[:2000],
            resume_text=resume_text[:2500]
        )

        response, provider = self.ai.generate(prompt, self.preferred_provider)
        result = parse_json_response(response)
        result['_provider'] = provider
        return result

    def optimize_resume(self, resume_text: str, job_description: str,
                       missing_keywords: list) -> dict:
        """
        Generate optimized resume content.

        Returns dict with: professional_summary, optimized_experience,
                         skills_section, additional_suggestions
        """
        prompt = OPTIMIZATION_PROMPT.format(
            job_desc=job_description[:1500],
            resume_text=resume_text[:2000],
            missing_keywords=", ".join(missing_keywords[:10])
        )

        response, provider = self.ai.generate(prompt, self.preferred_provider)
        result = parse_json_response(response)
        result['_provider'] = provider
        return result

    def full_optimization(self, resume_text: str, job_description: str) -> dict:
        """
        Run full analysis and optimization pipeline.

        Returns dict with both analysis and optimization results.
        """
        # Step 1: Analyze
        analysis = self.analyze_resume(resume_text, job_description)

        # Step 2: Optimize
        missing = analysis.get('missing_keywords', [])
        optimization = self.optimize_resume(resume_text, job_description, missing)

        return {
            'analysis': analysis,
            'optimization': optimization
        }


# Example usage and testing
if __name__ == "__main__":
    print("=" * 60)
    print("  Resume Optimizer - Multi-Provider AI Integration")
    print("=" * 60)

    # Check available providers
    ai = AIManager()
    available = ai.get_available_providers()
    print(f"\nAvailable AI providers: {available}")

    if not available:
        print("\nNo AI providers available!")
        print("To use this service, either:")
        print("  1. Install and run Ollama (free, local)")
        print("  2. Set OPENAI_API_KEY environment variable")
        print("  3. Set ANTHROPIC_API_KEY environment variable")
    else:
        print(f"\nUsing: {available[0]}")

        # Test with sample data
        optimizer = ResumeOptimizer()

        sample_resume = """
        John Doe
        Software Developer

        Experience:
        - Developed web applications using Python
        - Worked with databases and APIs
        - Collaborated with team members on projects

        Skills: Python, SQL, JavaScript
        """

        sample_job = """
        Senior Data Analyst

        Requirements:
        - 3+ years of data analysis experience
        - Proficiency in Python, SQL, and Tableau
        - Experience with machine learning
        - Strong communication skills
        - Agile methodology experience
        """

        print("\nRunning analysis...")
        try:
            result = optimizer.analyze_resume(sample_resume, sample_job)
            print(f"\nMatch Score: {result.get('match_score', 'N/A')}%")
            print(f"Provider used: {result.get('_provider', 'Unknown')}")
            print(f"Missing keywords: {result.get('missing_keywords', [])[:5]}")
        except Exception as e:
            print(f"Error: {e}")
