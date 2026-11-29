"""AI Explanation Service.

Translates deterministic impact analysis findings and risk scores into
clear, actionable natural-language architectural insights.

Strict Principle:
AI is an EXPLANATION layer, NOT the source of truth.
It only interprets the verified dependency graph facts and never hallucinates
or overrides deterministic analysis.
"""
import os
import json
import urllib.request
import urllib.error
from typing import Any, Optional


class AIExplanationService:
    """Explains deterministic change impact analysis findings using AI."""

    @classmethod
    def explain_impact(cls, impact_data: dict[str, Any]) -> dict[str, Any]:
        """Generates an architectural explanation of the change impact.

        Args:
            impact_data: Structured output from ImpactAnalysisService

        Returns:
            Dictionary with:
              - executive_summary (str)
              - architectural_context (str)
              - key_risks (list[str])
              - mitigation_plan (list[str])
              - is_live_llm (bool)
        """
        gemini_key = os.getenv("GEMINI_API_KEY")
        openai_key = os.getenv("OPENAI_API_KEY")

        if gemini_key:
            try:
                return cls._call_gemini(impact_data, gemini_key)
            except Exception:
                pass  # Fall back to synthesis engine gracefully

        if openai_key:
            try:
                return cls._call_openai(impact_data, openai_key)
            except Exception:
                pass

        # High-precision deterministic natural language synthesis
        return cls._generate_deterministic_explanation(impact_data)

    @classmethod
    def _call_gemini(cls, impact_data: dict[str, Any], api_key: str) -> dict[str, Any]:
        """Calls Google Gemini API with strict grounding prompt."""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"
        
        prompt = cls._build_grounding_prompt(impact_data)
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"}
        }

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(text)
            parsed["is_live_llm"] = True
            return parsed

    @classmethod
    def _call_openai(cls, impact_data: dict[str, Any], api_key: str) -> dict[str, Any]:
        """Calls OpenAI API with strict grounding prompt."""
        url = "https://api.openai.com/v1/chat/completions"
        prompt = cls._build_grounding_prompt(impact_data)
        payload = {
            "model": "gpt-4o-mini",
            "messages": [
                {
                    "role": "system",
                    "content": "You are RepoLens AI. Explain ONLY the verified deterministic facts. Return valid JSON."
                },
                {"role": "user", "content": prompt}
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
        }

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            text = data["choices"][0]["message"]["content"]
            parsed = json.loads(text)
            parsed["is_live_llm"] = True
            return parsed

    @classmethod
    def _build_grounding_prompt(cls, impact_data: dict[str, Any]) -> str:
        return f"""
Analyze the following DETERMINISTIC code change impact analysis data and produce a structured JSON explanation.
Do NOT invent new dependencies or speculate outside these facts.

DATA:
- Target: {impact_data.get('target_name')} ({impact_data.get('target_type')}) in {impact_data.get('target_path')}
- Risk Score: {impact_data.get('risk_score')}/100 ({impact_data.get('risk_level')})
- Direct Dependents: {impact_data.get('direct_dependents_count')}
- Transitive Dependents: {impact_data.get('indirect_dependents_count')}
- Max Depth: {impact_data.get('max_depth')}
- Affected Files: {impact_data.get('total_affected_files')}
- Risk Factors: {json.dumps(impact_data.get('risk_factors', []))}
- Top Affected Components: {json.dumps([c.get('symbol_name') for c in impact_data.get('affected_components', [])[:10]])}

Return JSON with exact keys:
{{
  "executive_summary": "string (2-3 sentences)",
  "architectural_context": "string (why this change ripples through the system)",
  "key_risks": ["string"],
  "mitigation_plan": ["string"]
}}
"""

    @classmethod
    def _generate_deterministic_explanation(cls, impact_data: dict[str, Any]) -> dict[str, Any]:
        """Generates natural language architectural insights without external API dependencies."""
        target_name = impact_data.get("target_name", "Target")
        target_type = impact_data.get("target_type", "component")
        target_path = impact_data.get("target_path", "unknown")
        risk_score = impact_data.get("risk_score", 0)
        risk_level = impact_data.get("risk_level", "LOW")
        direct_count = impact_data.get("direct_dependents_count", 0)
        indirect_count = impact_data.get("indirect_dependents_count", 0)
        total_files = impact_data.get("total_affected_files", 0)
        max_depth = impact_data.get("max_depth", 0)
        affected = impact_data.get("affected_components", [])

        # Executive summary
        if direct_count == 0:
            summary = (
                f"Modifying '{target_name}' in '{target_path}' is a localized change with zero downstream dependents detected. "
                "The blast radius is strictly confined to its local context."
            )
        else:
            summary = (
                f"Modifying '{target_name}' in '{target_path}' poses a {risk_level} risk (Score: {risk_score}/100). "
                f"It directly impacts {direct_count} component(s) and cascades across {total_files} file(s) up to {max_depth} layer(s) deep."
            )

        # Architectural context
        direct_names = [c["symbol_name"] for c in affected if c.get("is_direct")][:4]
        direct_str = ", ".join(f"'{n}'" for n in direct_names) if direct_names else "none"

        context = (
            f"As a {target_type} defined in '{target_path}', '{target_name}' serves as a dependency for downstream logic including {direct_str}. "
        )
        if indirect_count > 0:
            context += f"Changes here further propagate transitively to {indirect_count} secondary component(s)."
        else:
            context += "All detected dependents are direct consumers with no further cascading ripple effect."

        # Key risks
        key_risks = list(impact_data.get("risk_factors", []))
        if not key_risks:
            key_risks.append("No critical structural risks identified.")

        # Mitigation plan
        mitigation_plan = []
        if risk_level in ("HIGH", "CRITICAL"):
            mitigation_plan.append("Conduct an architectural pull request review focusing on interface backwards compatibility.")
            mitigation_plan.append("Introduce contract/parameter deprecation cycles rather than breaking existing signatures.")
        mitigation_plan.append(f"Execute comprehensive unit and integration tests across all {total_files} impacted file(s).")
        if indirect_count > 0:
            mitigation_plan.append(f"Verify edge cases in secondary consumers ({indirect_count} transitive dependent(s)).")

        return {
            "executive_summary": summary,
            "architectural_context": context,
            "key_risks": key_risks,
            "mitigation_plan": mitigation_plan,
            "is_live_llm": False,
        }
