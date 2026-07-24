import os
import time
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError(
        "GEMINI_API_KEY was not found in .env"
    )

client = genai.Client(api_key=api_key)

MODEL_NAME = "gemini-3.6-flash"
MAX_RETRIES = 3


def generate_with_retry(contents):

    last_error = None

    for attempt in range(MAX_RETRIES):

        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=contents
            )

            if response and response.text:
                return response.text

            raise RuntimeError(
                "Gemini returned an empty response."
            )

        except Exception as error:
            last_error = error
            error_text = str(error).lower()

            quota_error = (
                "429" in error_text
                or "resource_exhausted" in error_text
                or "resource exhausted" in error_text
                or "quota" in error_text
            )

            if quota_error:
                raise RuntimeError(
                    "Gemini API quota has been reached. "
                    "ScreenSense cannot generate another AI response "
                    "until API capacity becomes available again. "
                    "Please try again later or check the Gemini API "
                    "quota for the API key being used."
                ) from error

            temporary_error = (
                "503" in error_text
                or "unavailable" in error_text
                or "high demand" in error_text
                or "overloaded" in error_text
            )

            if not temporary_error:
                raise

            if attempt < MAX_RETRIES - 1:
                wait_time = 2 ** (attempt + 1)
                time.sleep(wait_time)

    raise RuntimeError(
        "Gemini is temporarily unavailable after "
        f"{MAX_RETRIES} attempts. "
        "Please try again shortly. "
        f"Last error: {last_error}"
    )


def analyze_screen(
    images,
    extracted_text="",
    user_context=""
):

    if not isinstance(images, list):
        images = [images]

    prompt = f"""
You are ScreenSense AI, a visual troubleshooting assistant.

The user uploaded {len(images)} screenshot(s).

Treat all screenshots as part of the same troubleshooting session
and analyze them together.

USER CONTEXT:

{user_context if user_context.strip() else "No additional context provided."}

OCR TEXT:

{extracted_text if extracted_text.strip() else "No OCR text available."}

Carefully inspect all screenshots.

Rules:

- Use information across screenshots to form one diagnosis.
- Pay attention to the screenshot order.
- Prioritize the user's question when provided.
- Do not assume every screenshot contains an error.
- Do not invent errors or unsupported causes.
- OCR may contain mistakes, so inspect the screenshots themselves.
- If code is visible, identify the relevant line when possible.
- If an error message is visible, explain what it means.
- Distinguish between an actual error, warning, successful result,
  and normal application output.
- Explain problems in beginner-friendly language.
- Give practical steps the user can actually follow.
- Do not unnecessarily repeat personal information visible on screen.

If a technical problem exists, respond using:

### What I Can See

Briefly explain the relevant information across the screenshots.

### Problem Detected

Clearly identify the main problem.

### Why This Happened

Explain the most likely cause using evidence from the screenshots.

### How to Fix It

Give clear numbered steps.

Include corrected code when useful.

If NO technical problem exists, respond using only:

### No Technical Issue Detected

Briefly explain that no technical error, warning, failure,
or malfunction was identified.

### What I Can See

Briefly explain what the screenshots show.

If the user asked a specific question, answer it clearly.

Do not include Problem Detected, Why This Happened,
or How to Fix It when there is no technical problem.
"""

    contents = [prompt]

    for image in images:
        contents.append(image)

    return generate_with_retry(contents)


def continue_analysis(
    previous_analysis,
    conversation_history,
    user_message="",
    images=None,
    extracted_text=""
):

    if images is None:
        images = []

    if not isinstance(images, list):
        images = [images]

    history_text = ""

    for item in conversation_history:

        history_text += f"""
USER:
{item["user"]}

SCREENSENSE:
{item["assistant"]}
"""

    prompt = f"""
You are ScreenSense AI continuing an existing troubleshooting conversation.

ORIGINAL DIAGNOSIS:

{previous_analysis}

FOLLOW-UP CONVERSATION SO FAR:

{history_text if history_text.strip() else "No previous follow-up messages."}

LATEST USER MESSAGE:

{user_message if user_message.strip() else "No written message provided."}

OCR FROM NEW SCREENSHOTS:

{extracted_text if extracted_text.strip() else "No new OCR text available."}

The new screenshots, if provided, represent the latest state
after the previous troubleshooting steps.

Carefully inspect the latest screenshots and use the entire
conversation as context.

Rules:

- Remember the original diagnosis.
- Remember all previous follow-up messages.
- Treat new screenshots as the latest visual state of the problem.
- Prioritize the user's latest question.
- Determine whether the previous problem is fixed, still present,
  or replaced by a new problem.
- Do not repeat the entire original diagnosis unnecessarily.
- Do not invent errors, fixes, successful results, or system behavior.
- Inspect screenshots as well as OCR text.
- Keep instructions practical and beginner-friendly.
- Do not unnecessarily repeat personal information visible on screen.

EVIDENCE AND CERTAINTY RULES:

- Clearly distinguish between information REPORTED by the user
  and information VERIFIED from screenshots.

- A user's statement is valid conversational evidence,
  but it is not visual verification.

- If the user says an error disappeared but provides no new screenshot,
  say:

  "Based on what you reported, the previous issue appears to be resolved."

- Do NOT claim that the application, connection, command, database,
  server, model, or other system definitely worked unless the
  available evidence confirms it.

- If a new screenshot clearly shows that the previous error is gone
  or the expected result occurred, you may state that the screenshot
  confirms it.

- If the evidence is insufficient to determine whether something
  worked, explicitly say that it cannot yet be confirmed.

- Never convert an assumption into a confirmed fact.

- When no new screenshot is provided, do not describe unseen
  application state as though you inspected it.

- Suggest a verification step when confirmation would be useful.

Respond using:

### What Changed

Explain what changed since the previous troubleshooting step.

State whether the change is based on:

- the user's report, or
- visual evidence from a new screenshot.

### Current Problem

Identify the current issue.

If the previous issue appears fixed, clearly state whether it:

- appears resolved based on the user's report, or
- is confirmed resolved by visual evidence.

Do not claim the entire application is working unless there is
enough evidence.

### What To Do Next

Give clear numbered steps for what the user should do next.

If the result has not been visually verified, include a simple
verification step when appropriate.

If everything appears resolved, say so and only suggest
verification steps that are genuinely useful.
"""

    contents = [prompt]

    for image in images:
        contents.append(image)

    return generate_with_retry(contents)