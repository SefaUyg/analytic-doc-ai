"""
Analytics Engine — handles numerical/analytical queries by:
 1. Asking the LLM to write Pandas code
 2. Executing that code in the secure sandbox
 3. Optionally asking the LLM to interpret the result and generate chart metadata
"""
import json
import logging
from typing import Any

import pandas as pd

from app.config import Settings
from app.models.schemas import ChartData, ChatResponse, QueryType
from app.services.code_sandbox import CodeSandbox, SandboxResult
from app.services.gemini_client import generate_text, parse_json_loose, strip_markdown_code_fence

logger = logging.getLogger(__name__)

CODE_GEN_SYSTEM = """You are an expert data analyst. You will be given a question and information about available Pandas DataFrames.
Write Python code to answer the question using Pandas.

Rules:
- DataFrames are already loaded as variables (e.g., df_0, df_1 …).
- Store the final answer in a variable called `_result_`.
- If a chart is requested or would be helpful, use matplotlib (plt) to create it.
- Do NOT use `input()`, file I/O, or network calls.
- The code must be self-contained and safe.
- Output ONLY valid Python code, no markdown fences."""

INTERPRET_SYSTEM = """You are an expert data analyst. Given a question, Python code that was executed, and the output,
provide a clear, concise interpretation in natural language.
If a chart was generated, describe what the chart shows.
Be specific and include key numbers where relevant."""

CHART_META_SYSTEM = """Given a pandas DataFrame result (as JSON), suggest chart metadata as JSON with keys:
chart_type (bar|line|pie|scatter), title, x_key, y_key.
Reply with ONLY valid JSON."""


class AnalyticsEngine:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._sandbox = CodeSandbox(timeout_seconds=settings.sandbox_timeout_seconds)

    async def analyze(
        self,
        question: str,
        dataframes: dict[str, pd.DataFrame],
        query_type: QueryType = QueryType.ANALYTICS,
    ) -> ChatResponse:
        df_info = self._describe_dataframes(dataframes)
        code = await self._generate_code(question, df_info)

        result: SandboxResult = self._sandbox.execute(code, dataframes=dataframes)

        if not result.success:
            logger.warning("Sandbox error: %s", result.error)
            return ChatResponse(
                answer=f"Analytics execution failed: {result.error}",
                query_type=query_type,
                analysis_code=code,
            )

        interpretation = await self._interpret(question, code, result)
        chart = await self._build_chart_metadata(result)

        return ChatResponse(
            answer=interpretation,
            query_type=query_type,
            chart=chart,
            analysis_code=code,
        )

    def _describe_dataframes(self, dataframes: dict[str, pd.DataFrame]) -> str:
        parts = []
        for name, df in dataframes.items():
            parts.append(
                f"DataFrame `{name}`: shape={df.shape}, columns={list(df.columns)}\n"
                f"  dtypes: {dict(df.dtypes.astype(str))}\n"
                f"  sample:\n{df.head(3).to_string(index=False)}"
            )
        return "\n\n".join(parts)

    async def _generate_code(self, question: str, df_info: str) -> str:
        prompt = f"""Available DataFrames:
{df_info}

Question: {question}

Write the Python/Pandas code to answer this question."""
        raw, _ = await generate_text(
            self.settings,
            system_instruction=CODE_GEN_SYSTEM,
            user_message=prompt,
            model=self.settings.gemini_model,
            temperature=0.0,
        )
        return strip_markdown_code_fence(raw)

    async def _interpret(
        self, question: str, code: str, result: SandboxResult
    ) -> str:
        output_summary = result.stdout or str(result.result) or "(no output)"
        prompt = f"""Question: {question}

Code executed:
```python
{code}
```

Output / result:
{output_summary}

Chart generated: {"Yes" if result.chart_base64 else "No"}

Provide a clear interpretation of the results."""

        text, _ = await generate_text(
            self.settings,
            system_instruction=INTERPRET_SYSTEM,
            user_message=prompt,
            model=self.settings.gemini_model,
            temperature=0.2,
        )
        return text or "No interpretation generated."

    async def _build_chart_metadata(self, result: SandboxResult) -> ChartData | None:
        if result.chart_base64:
            return ChartData(
                chart_type="image",
                title="Analysis Result",
                data=[],
                image_base64=result.chart_base64,
            )

        if result.result is None:
            return None

        try:
            if isinstance(result.result, pd.DataFrame) and len(result.result) > 0:
                df = result.result
                data_json = json.loads(df.to_json(orient="records"))

                meta_prompt = f"DataFrame columns: {list(df.columns)}\nSample: {data_json[:3]}"
                raw, _ = await generate_text(
                    self.settings,
                    system_instruction=CHART_META_SYSTEM,
                    user_message=meta_prompt,
                    model=self.settings.gemini_model,
                    temperature=0.0,
                )
                meta = parse_json_loose(raw)

                return ChartData(
                    chart_type=meta.get("chart_type", "bar"),
                    title=meta.get("title", "Analysis Result"),
                    data=data_json,
                    x_key=meta.get("x_key"),
                    y_key=meta.get("y_key"),
                )
        except Exception as e:
            logger.debug("Chart metadata generation failed: %s", e)

        return None
