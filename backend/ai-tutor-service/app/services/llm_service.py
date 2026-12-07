import json
import logging
import re
from typing import Any, AsyncGenerator, List, Optional

from openai import AsyncOpenAI

from ..core.config import settings
from ..schemas.tutor import ChatRequest, QuizQuestion, QuizRequest

logger = logging.getLogger(__name__)


class LLMService:
    """Service wrapper around NVIDIA NIM's OpenAI-compatible API (Nemotron 3.5 Super VL)."""

    def __init__(self):
        self.api_key = settings.NVIDIA_API_KEY
        self.model = settings.NVIDIA_MODEL
        self.base_url = settings.NVIDIA_BASE_URL
        self.client = AsyncOpenAI(
            base_url=self.base_url,
            api_key=self.api_key,
        )

    def _build_messages(
        self,
        messages: List[Any],
        system_prompt: str,
        image_parts: Optional[List[dict]] = None,
    ) -> List[dict]:
        """Build OpenAI chat completions messages list, attaching optional vision parts to the final user message."""
        formatted: List[dict] = []
        if system_prompt:
            formatted.append({"role": "system", "content": system_prompt})

        for m in messages:
            if isinstance(m, dict):
                m_role = m.get("role", "user")
                m_content = m.get("content", "")
            else:
                m_role = getattr(m, "role", "user")
                m_content = getattr(m, "content", "")

            if m_role in ("assistant", "model"):
                role = "assistant"
            elif m_role == "system":
                role = "system"
            else:
                role = "user"

            formatted.append({"role": role, "content": str(m_content)})

        if image_parts and formatted and formatted[-1]["role"] == "user":
            text_content = formatted[-1]["content"]
            formatted[-1]["content"] = [
                {"type": "text", "text": text_content},
                *image_parts,
            ]

        return formatted

    async def _create_completion(
        self,
        messages: List[dict],
        stream: bool = False,
        seed: Optional[int] = None,
    ) -> Any:
        """Send chat completion request to NVIDIA NIM API."""
        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": 1,
            "top_p": 0.95,
            "max_tokens": 16384,
            "extra_body": {"chat_template_kwargs": {"enable_thinking": True}},
            "stream": stream,
        }
        if seed is not None:
            kwargs["seed"] = seed

        return await self.client.chat.completions.create(**kwargs)

    @staticmethod
    def _strip_thinking(content: str) -> str:
        """Remove any inline <think>...</think> blocks if emitted inside content."""
        return re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()

    def _parse_json_response(self, content: str) -> Any:
        """Extract and parse JSON payload from model output."""
        cleaned = self._strip_thinking(content)

        if "```json" in cleaned:
            cleaned = cleaned.split("```json", 1)[1].split("```", 1)[0].strip()
        elif "```" in cleaned:
            cleaned = cleaned.split("```", 1)[1].split("```", 1)[0].strip()
        else:
            array_match = re.search(r"\[.*\]", cleaned, re.DOTALL)
            object_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
            if array_match:
                cleaned = array_match.group(0)
            elif object_match:
                cleaned = object_match.group(0)

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            stripped = cleaned.strip()
            if stripped.startswith("["):
                last_bracket = cleaned.rfind("]")
                if last_bracket != -1:
                    return json.loads(cleaned[: last_bracket + 1])
            elif stripped.startswith("{"):
                last_brace = cleaned.rfind("}")
                if last_brace != -1:
                    return json.loads(cleaned[: last_brace + 1])
            logger.error(f"Failed to parse JSON: {cleaned}")
            raise Exception(f"Failed to parse NVIDIA Nemotron response as JSON: {str(e)}") from e

    async def get_chat_response(self, request: ChatRequest, context: str = "") -> str:
        """Get a non-streaming chat response from NVIDIA Nemotron."""
        system_prompt = (
            "You are a helpful AI Tutor for an E-learning platform. "
            "Help students understand complex concepts, explain code, and provide guidance on their courses."
        )
        if request.course_id:
            system_prompt += f" You are currently helping with the course: {request.course_id}."
        if context:
            system_prompt += f"\n\nContext for current discussion:\n{context}"

        messages = self._build_messages(request.messages, system_prompt)
        completion = await self._create_completion(messages, stream=False, seed=42)

        if not completion.choices:
            raise Exception("NVIDIA Nemotron returned no choices")

        content = completion.choices[0].message.content or ""
        return self._strip_thinking(content)

    async def stream_chat_response(self, request: ChatRequest, context: str = "") -> AsyncGenerator[str, None]:
        """Stream a chat response from NVIDIA Nemotron."""
        system_prompt = (
            f"You are a helpful AI Tutor for an E-learning platform. Help students understand complex concepts. Context: {context}"
            if context
            else "You are a helpful AI Tutor for an E-learning platform."
        )

        messages = self._build_messages(request.messages, system_prompt)
        completion = await self._create_completion(messages, stream=True, seed=42)

        async for chunk in completion:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if delta and delta.content is not None:
                yield delta.content

    async def generate_quiz(
        self,
        request: QuizRequest,
        course_context: str,
        inline_parts: Optional[List[dict]] = None,
    ) -> List[QuizQuestion]:
        """Generate a multiple-choice quiz using NVIDIA Nemotron 3.5 Super VL (supports text and images)."""
        system_prompt = (
            "You are an expert educator. Generate a multiple-choice quiz based on the provided lesson and course content. "
            f"Generate exactly {request.num_questions} questions for this lesson. "
            "Return the output strictly as a JSON list of objects, each containing: "
            "'question', 'options' (list of 4 strings), 'correct_answer' (must be one of the options), and 'explanation'."
        )
        prompt = (
            f"Lesson & Course Content:\n{course_context}\n\n"
            f"Please generate {request.num_questions} multiple-choice questions testing comprehension of this lesson."
        )

        messages = self._build_messages(
            [{"role": "user", "content": prompt}],
            system_prompt=system_prompt,
            image_parts=inline_parts,
        )

        completion = await self._create_completion(messages, stream=False)
        if not completion.choices:
            raise Exception("NVIDIA Nemotron returned no choices")

        content = completion.choices[0].message.content or ""
        logger.warning(f"NVIDIA Nemotron Quiz Content Length: {len(content)}")
        logger.warning(f"NVIDIA Nemotron Quiz Content: {content}")

        if not content.strip():
            raise Exception("NVIDIA Nemotron returned an empty response")

        questions_data = self._parse_json_response(content)
        if isinstance(questions_data, dict) and "questions" in questions_data:
            questions_data = questions_data["questions"]

        sanitized_questions = []
        for q in questions_data:
            if not isinstance(q, dict):
                continue
            question_text = str(q.get("question", "")).strip()
            if not question_text:
                continue

            raw_options = q.get("options", [])
            options = (
                [str(opt).strip() for opt in raw_options if str(opt).strip()]
                if isinstance(raw_options, list)
                else []
            )

            raw_answer = str(q.get("correct_answer", "")).strip()

            # Map single-letter answers like "A".."D" to option text
            if len(raw_answer) == 1 and raw_answer.upper() in ["A", "B", "C", "D"] and options:
                idx = ord(raw_answer.upper()) - ord("A")
                if 0 <= idx < len(options):
                    raw_answer = options[idx]

            if raw_answer and raw_answer not in options:
                options.append(raw_answer)

            while len(options) < 4:
                options.append(f"Additional option {len(options) + 1}")

            explanation = str(q.get("explanation", "Correct based on the lesson material."))

            sanitized_questions.append({
                "question": question_text,
                "options": options[:4],
                "correct_answer": raw_answer if raw_answer in options[:4] else options[0],
                "explanation": explanation,
            })

        return [QuizQuestion(**q) for q in sanitized_questions]

    async def get_recommendations(self, user_interests: str, available_courses: List[dict]) -> dict:
        """Get course recommendations using NVIDIA Nemotron with fallback to available courses."""
        if not available_courses:
            return {
                "recommendations": [],
                "explanation": "No courses are currently available for recommendation.",
            }

        fallback_recs = [
            {
                "course_id": str(c.get("id")),
                "title": c.get("title", "Course"),
                "reason": f"Popular {c.get('category', 'general')} course on the platform.",
            }
            for c in available_courses[:3]
        ]

        system_prompt = (
            "You are a career advisor. Based on the user's interests and available courses, "
            "recommend the top 3 courses. Provide a brief explanation for each recommendation. "
            "Return JSON with 'recommendations' (list of objects with 'course_id', 'title', 'reason') and 'explanation'."
        )
        courses_str = "\n".join(
            [f"- {c.get('id')}: {c.get('title')} ({c.get('category', 'N/A')})" for c in available_courses]
        )
        prompt = f"User Interests/History: {user_interests}\n\nAvailable Courses:\n{courses_str}"

        messages = self._build_messages([{"role": "user", "content": prompt}], system_prompt=system_prompt)

        try:
            completion = await self._create_completion(messages, stream=False)
            if not completion.choices:
                return {
                    "recommendations": fallback_recs,
                    "explanation": "Trending courses on the platform.",
                }

            content = completion.choices[0].message.content or ""
            logger.info(f"NVIDIA Nemotron Recommendation Content: {content}")
            if not content.strip():
                return {
                    "recommendations": fallback_recs,
                    "explanation": "Trending courses on the platform.",
                }

            parsed = self._parse_json_response(content)
            if isinstance(parsed, list):
                return {
                    "recommendations": parsed,
                    "explanation": "Recommended based on your learning journey and platform trends.",
                }
            if isinstance(parsed, dict):
                recs = parsed.get("recommendations", parsed.get("courses", []))
                expl = parsed.get("explanation", "Recommended based on your learning journey and platform trends.")
                return {
                    "recommendations": recs if isinstance(recs, list) else fallback_recs,
                    "explanation": str(expl),
                }

            return {
                "recommendations": fallback_recs,
                "explanation": "Recommended courses based on trending topics.",
            }
        except Exception as e:
            logger.warning(f"Failed to generate NVIDIA Nemotron recommendations, using fallback: {e}")
            return {
                "recommendations": fallback_recs,
                "explanation": "Recommended courses based on trending topics.",
            }


llm_service = LLMService()
