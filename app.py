import streamlit as st
from PIL import Image

from screensense.vision import extract_text
from screensense.analyzer import detect_error
from screensense.gemini_analyzer import analyze_screen, continue_analysis


st.set_page_config(
    page_title="ScreenSense AI",
    layout="wide"
)


if "analysis_history" not in st.session_state:
    st.session_state.analysis_history = []

if "initial_analysis" not in st.session_state:
    st.session_state.initial_analysis = None

if "analysis_complete" not in st.session_state:
    st.session_state.analysis_complete = False

if "session_status" not in st.session_state:
    st.session_state.session_status = "Ready"

if "upload_version" not in st.session_state:
    st.session_state.upload_version = 0

if "last_ai_error" not in st.session_state:
    st.session_state.last_ai_error = None


def start_new_analysis():
    st.session_state.analysis_history = []
    st.session_state.initial_analysis = None
    st.session_state.analysis_complete = False
    st.session_state.session_status = "Ready"
    st.session_state.last_ai_error = None
    st.session_state.upload_version += 1


def clear_previous_analysis():
    st.session_state.analysis_history = []
    st.session_state.initial_analysis = None
    st.session_state.analysis_complete = False
    st.session_state.last_ai_error = None


def get_session_status():

    status = st.session_state.get(
        "session_status",
        "Ready"
    )

    status_data = {

        "Ready": {
            "icon": "⚪",
            "label": "Ready",
            "description": "Upload screenshots to begin troubleshooting."
        },

        "Investigating": {
            "icon": "🔍",
            "label": "Investigating",
            "description": "ScreenSense is analyzing the problem."
        },

        "Solution Provided": {
            "icon": "💡",
            "label": "Solution Provided",
            "description": "A possible solution has been generated."
        },

        "Waiting for Result": {
            "icon": "⏳",
            "label": "Waiting for Result",
            "description": "Try the suggested steps and tell ScreenSense what happened."
        },

        "Resolved": {
            "icon": "✅",
            "label": "Resolved",
            "description": "The troubleshooting issue has been confirmed as resolved."
        }
    }

    return status_data.get(
        status,
        status_data["Ready"]
    )


def show_session_status():

    status = get_session_status()

    html = (
        '<div class="session-status">'
        '<div class="session-status-label">'
        'TROUBLESHOOTING STATUS'
        '</div>'
        '<div class="session-status-title">'
        f'{status["icon"]} {status["label"]}'
        '</div>'
        '<div class="session-status-description">'
        f'{status["description"]}'
        '</div>'
        '</div>'
    )

    st.markdown(
        html,
        unsafe_allow_html=True
    )


def determine_followup_status(
    response,
    has_new_screenshots
):

    response_lower = response.lower()

    confirmed_phrases = [
        "confirmed resolved",
        "confirmed as resolved",
        "screenshot confirms",
        "visually confirmed",
        "visual evidence confirms",
        "confirmed that the previous issue is resolved",
        "confirmed that the issue is resolved"
    ]

    reported_phrases = [
        "based on your report",
        "based on what you reported",
        "appears to be resolved",
        "appears resolved",
        "cannot yet be visually confirmed",
        "not visually confirmed"
    ]

    unresolved_phrases = [
        "still present",
        "still occurring",
        "new problem",
        "new issue",
        "new error",
        "current issue",
        "still failing",
        "not resolved"
    ]

    if has_new_screenshots:

        if any(
            phrase in response_lower
            for phrase in confirmed_phrases
        ):
            return "Resolved"

    if any(
        phrase in response_lower
        for phrase in unresolved_phrases
    ):
        return "Solution Provided"

    if any(
        phrase in response_lower
        for phrase in reported_phrases
    ):
        return "Waiting for Result"

    return "Waiting for Result"


def get_friendly_ai_error(error_message):

    error_lower = error_message.lower()

    if (
        "quota" in error_lower
        or "429" in error_lower
        or "resource_exhausted" in error_lower
        or "resource exhausted" in error_lower
    ):
        return (
            "Gemini API quota has been reached. "
            "ScreenSense cannot generate another AI response right now. "
            "Please wait for your API quota to become available again "
            "or check the quota for your Gemini API key."
        )

    if (
        "503" in error_lower
        or "unavailable" in error_lower
        or "high demand" in error_lower
        or "overloaded" in error_lower
    ):
        return (
            "Gemini is temporarily unavailable because the service "
            "is experiencing high demand. Please try the analysis again shortly."
        )

    return (
        "ScreenSense could not connect to the AI service. "
        "Please try again."
    )


st.markdown(
    """
<style>

.block-container {
    max-width: 1200px;
    padding-top: 2rem;
    padding-bottom: 4rem;
}

.main-title {
    font-size: 3rem;
    font-weight: 800;
    margin-bottom: 0;
}

.subtitle {
    font-size: 1.15rem;
    color: #777;
    margin-bottom: 2rem;
}

.status-card {
    padding: 18px 22px;
    border-radius: 12px;
    border: 1px solid rgba(128,128,128,0.25);
    margin-bottom: 15px;
    min-height: 95px;
}

.error-title {
    font-size: 1.2rem;
    font-weight: 700;
    margin-top: 6px;
}

.small-text {
    opacity: 0.65;
    font-size: 0.82rem;
    font-weight: 600;
}

.session-status {
    padding: 20px 22px;
    border-radius: 12px;
    border: 1px solid rgba(128,128,128,0.25);
    margin-top: 1rem;
    margin-bottom: 1.2rem;
    background: rgba(128,128,128,0.04);
}

.session-status-label {
    opacity: 0.6;
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: 0.05rem;
    margin-bottom: 8px;
}

.session-status-title {
    font-size: 1.25rem;
    font-weight: 750;
    margin-bottom: 5px;
}

.session-status-description {
    opacity: 0.72;
    font-size: 0.9rem;
}

.ai-unavailable {
    padding: 18px 20px;
    border-radius: 10px;
    border: 1px solid rgba(255, 75, 75, 0.30);
    background: rgba(255, 75, 75, 0.08);
    margin-top: 10px;
    margin-bottom: 15px;
}

.ai-unavailable-title {
    font-size: 1.05rem;
    font-weight: 700;
    margin-bottom: 6px;
}

.ai-unavailable-text {
    font-size: 0.95rem;
    opacity: 0.85;
}

div.stButton > button {
    border-radius: 10px;
    height: 3rem;
    font-weight: 600;
}

</style>
""",
    unsafe_allow_html=True
)


st.markdown(
    '<div class="main-title">ScreenSense AI</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Upload one or more related screenshots. ScreenSense '
    'understands the complete context and helps you troubleshoot the problem.'
    '</div>',
    unsafe_allow_html=True
)


uploader_key = (
    f"initial_screenshots_{st.session_state.upload_version}"
)

context_key = (
    f"initial_user_context_{st.session_state.upload_version}"
)


uploaded_files = st.file_uploader(
    "Upload screenshots",
    type=["png", "jpg", "jpeg"],
    accept_multiple_files=True,
    help="Upload one or more screenshots related to the same problem.",
    key=uploader_key
)


user_context = st.text_area(
    "What do you need help with? (Optional)",
    placeholder=(
        "Example: The first screenshot shows my code and "
        "the second shows the error."
    ),
    height=100,
    key=context_key
)


if not uploaded_files:

    st.info(
        "Upload one or more screenshots above to start an AI-powered analysis."
    )


else:

    images = []

    for uploaded_file in uploaded_files:

        image = Image.open(
            uploaded_file
        ).convert("RGB")

        images.append(image)


    st.success(
        f"{len(images)} screenshot(s) ready for analysis."
    )


    st.subheader(
        "Screenshot Preview"
    )


    preview_columns = st.columns(
        min(len(images), 3)
    )


    for index, image in enumerate(images):

        with preview_columns[
            index % len(preview_columns)
        ]:

            st.image(
                image,
                caption=f"Screenshot {index + 1}",
                use_container_width=True
            )


    if st.button(
        "Analyze with ScreenSense AI",
        type="primary",
        key=f"analyze_{st.session_state.upload_version}"
    ):

        clear_previous_analysis()

        st.session_state.session_status = "Investigating"

        with st.spinner(
            "ScreenSense is reading and understanding your screenshots..."
        ):

            extracted_texts = []

            for index, image in enumerate(images):

                text = extract_text(
                    image
                )

                extracted_texts.append(
                    f"""
SCREENSHOT {index + 1}
--------------------
{text}
"""
                )


            combined_text = "\n".join(
                extracted_texts
            )


            analysis = detect_error(
                combined_text
            )


            try:

                ai_analysis = analyze_screen(
                    images,
                    combined_text,
                    user_context
                )

                ai_error = None


            except Exception as error:

                ai_analysis = None
                ai_error = str(error)


        st.divider()

        st.subheader(
            "Diagnosis"
        )


        col1, col2 = st.columns(2)


        with col1:

            if analysis["detected"]:

                st.markdown(
                    f"""
<div class="status-card">
<div class="small-text">DETECTED PROBLEM</div>
<div class="error-title">{analysis["error_type"]}</div>
</div>
""",
                    unsafe_allow_html=True
                )


            else:

                st.markdown(
                    """
<div class="status-card">
<div class="small-text">LOCAL ANALYSIS</div>
<div class="error-title">No known error detected</div>
</div>
""",
                    unsafe_allow_html=True
                )


        with col2:

            if analysis["detected"]:

                confidence = analysis["confidence"]

                st.markdown(
                    f"""
<div class="status-card">
<div class="small-text">DETECTION CONFIDENCE</div>
<div class="error-title">{confidence}%</div>
</div>
""",
                    unsafe_allow_html=True
                )


            else:

                st.markdown(
                    """
<div class="status-card">
<div class="small-text">AI STATUS</div>
<div class="error-title">AI analysis requested</div>
</div>
""",
                    unsafe_allow_html=True
                )


        with st.expander(
            "View extracted screen text"
        ):

            for index, text in enumerate(
                extracted_texts
            ):

                st.markdown(
                    f"**Screenshot {index + 1}**"
                )


                cleaned_text = text.split(
                    "--------------------",
                    1
                )[-1].strip()


                if cleaned_text:

                    st.code(
                        cleaned_text
                    )


                else:

                    st.write(
                        "No readable text was detected."
                    )


        st.divider()

        st.subheader(
            "ScreenSense AI Troubleshooting"
        )


        if ai_analysis:

            st.session_state.initial_analysis = ai_analysis

            st.session_state.analysis_history = []

            st.session_state.analysis_complete = True

            st.session_state.last_ai_error = None


            if analysis["detected"]:

                st.session_state.session_status = (
                    "Solution Provided"
                )


            else:

                st.session_state.session_status = (
                    "Waiting for Result"
                )


            st.markdown(
                "ScreenSense analyzed all uploaded "
                "screenshots together and generated "
                "a troubleshooting report."
            )


            with st.expander(
                "View full AI diagnosis",
                expanded=True
            ):

                st.markdown(
                    ai_analysis
                )


        else:

            st.session_state.initial_analysis = None

            st.session_state.analysis_history = []

            st.session_state.analysis_complete = False

            st.session_state.session_status = "Ready"

            st.session_state.last_ai_error = ai_error


            friendly_error = get_friendly_ai_error(
                ai_error or ""
            )


            st.markdown(
                f"""
<div class="ai-unavailable">
<div class="ai-unavailable-title">
AI analysis is temporarily unavailable
</div>
<div class="ai-unavailable-text">
{friendly_error}
</div>
</div>
""",
                unsafe_allow_html=True
            )


            if ai_error:

                with st.expander(
                    "View technical details"
                ):

                    st.code(
                        ai_error
                    )


            st.info(
                "Your screenshot was still processed by "
                "ScreenSense's local OCR and error detector. "
                "You can retry the AI analysis when Gemini is available."
            )


            if st.button(
                "Retry AI Analysis",
                type="primary",
                key=f"retry_ai_{st.session_state.upload_version}"
            ):

                st.rerun()


if st.session_state.initial_analysis:

    st.divider()

    st.subheader(
        "Continue Troubleshooting"
    )


    st.markdown(
        "Still having trouble? Tell ScreenSense "
        "what happened next and optionally upload "
        "new screenshots."
    )


    if st.session_state.analysis_history:

        st.markdown(
            "### Conversation"
        )


        for item in st.session_state.analysis_history:

            with st.chat_message(
                "user"
            ):

                if item["user"].strip():

                    st.markdown(
                        item["user"]
                    )


                else:

                    st.markdown(
                        "Uploaded new screenshot(s)."
                    )


            with st.chat_message(
                "assistant"
            ):

                st.markdown(
                    item["assistant"]
                )


    with st.form(
        "followup_form",
        clear_on_submit=True
    ):

        followup_message = st.text_area(
            "What happened next?",
            placeholder=(
                "Example: I followed the steps above, "
                "but now I'm getting a different error."
            )
        )


        followup_files = st.file_uploader(
            "Upload new screenshots (optional)",
            type=["png", "jpg", "jpeg"],
            accept_multiple_files=True,
            help=(
                "Upload screenshots showing what "
                "happened after trying the suggested fix."
            )
        )


        continue_button = st.form_submit_button(
            "Continue Troubleshooting",
            type="primary"
        )


    show_session_status()


    if st.button(
        "＋ Start New Analysis",
        key="start_new_analysis"
    ):

        start_new_analysis()

        st.rerun()


    if continue_button:

        if (
            not followup_message.strip()
            and not followup_files
        ):

            st.warning(
                "Tell ScreenSense what happened "
                "next or upload a new screenshot."
            )


        else:

            st.session_state.session_status = (
                "Investigating"
            )


            with st.spinner(
                "ScreenSense is analyzing what happened next..."
            ):

                followup_images = []

                followup_texts = []


                if followup_files:

                    for index, file in enumerate(
                        followup_files
                    ):

                        new_image = (
                            Image.open(file)
                            .convert("RGB")
                        )


                        followup_images.append(
                            new_image
                        )


                        new_text = extract_text(
                            new_image
                        )


                        followup_texts.append(
                            f"""
FOLLOW-UP SCREENSHOT {index + 1}
-------------------------------
{new_text}
"""
                        )


                combined_followup_text = "\n".join(
                    followup_texts
                )


                try:

                    followup_response = continue_analysis(
                        st.session_state.initial_analysis,
                        st.session_state.analysis_history,
                        followup_message,
                        followup_images,
                        combined_followup_text
                    )


                    new_status = determine_followup_status(
                        followup_response,
                        bool(followup_images)
                    )


                    st.session_state.session_status = (
                        new_status
                    )


                    st.session_state.analysis_history.append(
                        {
                            "user": followup_message,
                            "assistant": followup_response
                        }
                    )


                    st.session_state.last_ai_error = None

                    st.rerun()


                except Exception as error:

                    st.session_state.session_status = (
                        "Waiting for Result"
                    )

                    st.session_state.last_ai_error = str(
                        error
                    )


                    friendly_error = get_friendly_ai_error(
                        str(error)
                    )


                    st.error(
                        friendly_error
                    )


                    with st.expander(
                        "View technical details"
                    ):

                        st.code(
                            str(error)
                        )