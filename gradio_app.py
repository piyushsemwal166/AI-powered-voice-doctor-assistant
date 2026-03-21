# if you dont use pipenv uncomment the following:
from dotenv import load_dotenv

#VoiceBot UI with Gradio
import os
import tempfile
import time
from pathlib import Path
import gradio as gr


load_dotenv(dotenv_path=Path(__file__).with_name(".env"), override=True)

from brain_of_the_doctor import encode_image, analyze_image_with_query
from voice_of_the_patient import transcribe_with_groq
# from voice_of_the_doctor import text_to_speech_with_gtts, text_to_speech_with_elevenlabs
from voice_of_the_doctor import text_to_speech_with_gtts

system_prompt="""You have to act as a professional doctor, i know you are not but this is for learning purpose. 
            What's in this image?. Do you find anything wrong with it medically? 
            If you make a differential, suggest some remedies for them. Donot add any numbers or special characters in 
            your response. Your response should be in one long paragraph. Also always answer as if you are answering to a real person.
            Donot say 'In the image I see' but say 'With what I see, I think you have ....'
            Dont respond as an AI model in markdown, your answer should mimic that of an actual doctor not an AI bot, 
            Keep your answer concise (max 2 sentences). No preamble, start your answer right away please"""


def wait_for_uploaded_file(file_path, attempts=8, delay=0.12):
    if not file_path:
        return False

    for _ in range(attempts):
        if os.path.isfile(file_path):
            try:
                if os.path.getsize(file_path) > 0:
                    return True
            except OSError:
                pass
        time.sleep(delay)
    return False


def process_inputs(audio_filepath, image_filepath):
    if not wait_for_uploaded_file(audio_filepath):
        return (
            "Audio input error.",
            "Please record or upload audio again. The file was missing, empty, or not ready yet.",
            None,
        )

    groq_api_key = os.environ.get("GROQ_API_KEY")
    if not groq_api_key:
        return (
            "Configuration error: GROQ_API_KEY is missing.",
            "Set GROQ_API_KEY in your environment or .env file and restart the app.",
            None,
        )

    try:
        speech_to_text_output = transcribe_with_groq(
            GROQ_API_KEY=groq_api_key,
            audio_filepath=audio_filepath,
            stt_model="whisper-large-v3",
        )
    except Exception as exc:
        error_text = str(exc)
        if "invalid_api_key" in error_text.lower() or "401" in error_text:
            return (
                "Authentication failed while transcribing audio.",
                "Your GROQ_API_KEY is invalid. Replace it with a valid key and restart the app.",
                None,
            )

        return (
            "Transcription failed.",
            f"Unexpected transcription error: {error_text}",
            None,
        )

    # Handle the image input
    try:
        if image_filepath:
            if not wait_for_uploaded_file(image_filepath):
                doctor_response = (
                    "I could not read the uploaded image file this time. "
                    "Please upload the image again and retry."
                )
            else:
                doctor_response = analyze_image_with_query(query=system_prompt+speech_to_text_output, encoded_image=encode_image(image_filepath), model="meta-llama/llama-4-scout-17b-16e-instruct") #model="meta-llama/llama-4-maverick-17b-128e-instruct") 
        else:
            doctor_response = "No image provided for me to analyze"
    except Exception as exc:
        return (
            speech_to_text_output,
            f"Image analysis failed: {exc}",
            None,
        )

    # voice_of_doctor = text_to_speech_with_elevenlabs(input_text=doctor_response, output_filepath="final.mp3") 
    try:
        output_filepath = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3").name
        voice_of_doctor = text_to_speech_with_gtts(
            input_text=doctor_response,
            output_filepath=output_filepath,
            play_audio=False,
        )
    except Exception as exc:
        return (
            speech_to_text_output,
            f"{doctor_response}\n\nText-to-speech failed: {exc}",
            None,
        )


    return speech_to_text_output, doctor_response, voice_of_doctor


def clear_outputs():
    return None, None, "", "", None


custom_css = """
:root {
    --bg: #f6f3ec;
    --ink: #11221f;
    --card: #ffffff;
    --accent: #0f766e;
    --accent-2: #f59e0b;
    --line: #d9d3c7;
}

.gradio-container {
    font-family: 'Gill Sans', 'Segoe UI', sans-serif;
    background:
        radial-gradient(circle at 10% 5%, rgba(245, 158, 11, 0.18), transparent 35%),
        radial-gradient(circle at 90% 0%, rgba(15, 118, 110, 0.18), transparent 35%),
        var(--bg);
}

.hero h1,
.feature-card h3,
.panel h2,
.about-card h2,
.timeline-card h2,
.faq-card h2,
.trust-card h2,
.footer-card h3,
.footer-card h4 {
    font-family: 'Bookman Old Style', 'Palatino Linotype', serif;
    letter-spacing: 0.2px;
}

.app-shell {
    max-width: 1150px;
    margin: 0 auto;
    padding: 16px 18px 28px;
}

.nav-wrap {
    display: flex;
    justify-content: space-between;
    align-items: center;
    border: 1px solid var(--line);
    border-radius: 14px;
    padding: 10px 16px;
    background: rgba(255, 255, 255, 0.86);
    backdrop-filter: blur(3px);
}

.nav-links {
    display: flex;
    gap: 14px;
    align-items: center;
    color: #35514c;
    font-size: 0.92rem;
}

.nav-chip {
    border: 1px solid var(--line);
    border-radius: 999px;
    padding: 5px 12px;
    background: #fff;
    color: var(--ink);
}

.brand {
    font-weight: 800;
    letter-spacing: 0.4px;
    color: var(--ink);
}

.hero {
    margin-top: 16px;
    border-radius: 18px;
    padding: 24px;
    color: #fff;
    background: linear-gradient(135deg, #134e4a, #0f766e 50%, #0b3d3a);
    box-shadow: 0 10px 35px rgba(17, 34, 31, 0.24);
    animation: rise 420ms ease-out;
}

.hero h1 {
    margin: 0;
    font-size: clamp(1.8rem, 4vw, 2.6rem);
    line-height: 1.15;
}

.hero p {
    margin: 12px 0 0;
    color: rgba(255, 255, 255, 0.9);
    max-width: 72ch;
}

.feature-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 12px;
    margin: 14px 0 12px;
}

.feature-card {
    border: 1px solid var(--line);
    background: var(--card);
    border-radius: 14px;
    padding: 14px;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.06);
}

.feature-card h3 {
    margin: 0;
    font-size: 1rem;
    color: var(--ink);
}

.feature-card p {
    margin: 8px 0 0;
    color: #324844;
    font-size: 0.93rem;
}

.panel {
    border: 1px solid var(--line);
    border-radius: 14px;
    background: rgba(255, 255, 255, 0.9);
    padding: 14px;
    box-shadow: 0 7px 18px rgba(0, 0, 0, 0.06);
}

.panel h2 {
    margin: 0 0 8px;
    color: var(--ink);
    font-size: 1.1rem;
}

.info-grid {
    display: grid;
    grid-template-columns: 1.2fr 1fr;
    gap: 12px;
    margin-top: 12px;
}

.about-card,
.timeline-card,
.faq-card,
.trust-card,
.footer-card {
    border: 1px solid var(--line);
    border-radius: 14px;
    background: rgba(255, 255, 255, 0.9);
    padding: 16px;
    box-shadow: 0 7px 18px rgba(0, 0, 0, 0.06);
}

.about-card h2,
.timeline-card h2,
.faq-card h2,
.trust-card h2 {
    margin: 0 0 8px;
    font-size: 1.08rem;
    color: var(--ink);
}

.about-card p,
.timeline-card p,
.faq-card p,
.trust-card p {
    margin: 0;
    color: #314742;
    line-height: 1.5;
}

.timeline-list {
    margin-top: 10px;
    display: grid;
    gap: 8px;
}

.timeline-item {
    border-left: 3px solid var(--accent);
    background: #f9f7f1;
    padding: 8px 10px;
    border-radius: 8px;
}

.timeline-item strong {
    color: #11352f;
}

.split-two {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    margin-top: 12px;
}

.faq-item {
    border-top: 1px solid var(--line);
    padding-top: 10px;
    margin-top: 10px;
}

.faq-item:first-child {
    border-top: 0;
    margin-top: 0;
    padding-top: 0;
}

.faq-item h4 {
    margin: 0 0 4px;
    color: #163630;
    font-size: 0.97rem;
}

.footer-card {
    margin-top: 12px;
    background: #0f1f1d;
    color: #d9ebe8;
}

.footer-grid {
    display: grid;
    grid-template-columns: 2fr 1fr 1fr;
    gap: 12px;
}

.footer-card h3,
.footer-card h4 {
    margin: 0 0 6px;
    color: #ffffff;
}

.footer-card p {
    margin: 0;
    color: #c3d7d3;
}

.small-note {
    margin-top: 12px;
    padding-top: 10px;
    border-top: 1px solid rgba(217, 235, 232, 0.28);
    font-size: 0.85rem;
    color: #99bab4;
}

@keyframes rise {
    from {
        transform: translateY(6px);
        opacity: 0.45;
    }
    to {
        transform: translateY(0);
        opacity: 1;
    }
}

@media (max-width: 900px) {
    .feature-grid {
        grid-template-columns: 1fr;
    }

    .info-grid,
    .split-two,
    .footer-grid {
        grid-template-columns: 1fr;
    }

    .nav-links {
        display: none;
    }

    .hero {
        padding: 18px;
    }
}
"""


with gr.Blocks(title="AI Doctor with Vision and Voice") as demo:
        with gr.Column(elem_classes=["app-shell"]):
                gr.HTML(
                        """
                        <div class="nav-wrap">
                            <div class="brand">AI Doctor Studio</div>
                            <div class="nav-links">
                                <span>Home</span>
                                <span>About</span>
                                <span>How It Works</span>
                                <span>FAQ</span>
                                <span class="nav-chip">Try Demo</span>
                            </div>
                        </div>
                        """
                )

                gr.HTML(
                        """
                        <section class="hero">
                            <h1>Talk, Show, and Get Fast Medical Guidance</h1>
                            <p>
                                Upload a symptom photo, describe how you feel in your own voice, and receive a concise doctor-style response with audio playback.
                            </p>
                        </section>
                        """
                )

                gr.HTML(
                        """
                        <section class="feature-grid">
                            <article class="feature-card">
                                <h3>Speech Intake</h3>
                                <p>Natural speech capture with automatic transcription for better symptom context.</p>
                            </article>
                            <article class="feature-card">
                                <h3>Image Reasoning</h3>
                                <p>Vision-aware triage to analyze visible signs and support differential thinking.</p>
                            </article>
                            <article class="feature-card">
                                <h3>Doctor Voice Reply</h3>
                                <p>Readable and listenable output so responses are easy to consume quickly.</p>
                            </article>
                        </section>
                        """
                )

                with gr.Row(equal_height=True):
                        with gr.Column(scale=5, elem_classes=["panel"]):
                                gr.HTML("<h2>Patient Intake</h2>")
                                audio_input = gr.Audio(
                                    sources=["microphone", "upload"],
                                        type="filepath",
                                        label="Record your symptoms",
                                )
                                image_input = gr.Image(type="filepath", label="Upload symptom image")
                                with gr.Row():
                                        analyze_btn = gr.Button("Analyze Case", variant="primary")
                                        clear_btn = gr.Button("Clear")

                        with gr.Column(scale=7, elem_classes=["panel"]):
                                gr.HTML("<h2>Clinical Output</h2>")
                                speech_output = gr.Textbox(label="Speech to Text", lines=4)
                                doctor_output = gr.Textbox(label="Doctor Response", lines=7)
                                voice_output = gr.Audio(type="filepath", label="Doctor Voice")

                analyze_btn.click(
                        fn=process_inputs,
                        inputs=[audio_input, image_input],
                        outputs=[speech_output, doctor_output, voice_output],
                )

                clear_btn.click(
                    fn=clear_outputs,
                    inputs=[],
                        outputs=[audio_input, image_input, speech_output, doctor_output, voice_output],
                    queue=False,
                )

                gr.HTML(
                        """
                        <section class="info-grid">
                            <article class="about-card">
                                <h2>About Us</h2>
                                <p>
                                    We are building a practical AI triage companion that helps people explain symptoms with voice and image together.
                                    Our focus is early guidance, clearer communication, and faster next-step decisions for non-emergency situations.
                                </p>
                            </article>
                            <article class="timeline-card">
                                <h2>How It Works</h2>
                                <div class="timeline-list">
                                    <div class="timeline-item"><strong>Step 1:</strong> Record your symptoms in your own words.</div>
                                    <div class="timeline-item"><strong>Step 2:</strong> Upload a relevant image for visual context.</div>
                                    <div class="timeline-item"><strong>Step 3:</strong> Receive a concise doctor-style explanation and voice response.</div>
                                </div>
                            </article>
                        </section>

                        <section class="split-two">
                            <article class="trust-card">
                                <h2>Trust and Safety</h2>
                                <p>
                                    This assistant is designed for educational support and symptom discussion.
                                    It does not replace in-person diagnosis, emergency care, or prescriptions from licensed clinicians.
                                </p>
                            </article>
                            <article class="faq-card">
                                <h2>FAQ</h2>
                                <div class="faq-item">
                                    <h4>Can this diagnose me?</h4>
                                    <p>It provides guidance and possible differentials, not a final diagnosis.</p>
                                </div>
                                <div class="faq-item">
                                    <h4>What if I have severe symptoms?</h4>
                                    <p>Use emergency services or contact a doctor immediately for urgent concerns.</p>
                                </div>
                                <div class="faq-item">
                                    <h4>What inputs work best?</h4>
                                    <p>Clear voice recordings and focused, well-lit symptom images.</p>
                                </div>
                            </article>
                        </section>

                        <footer class="footer-card">
                            <div class="footer-grid">
                                <div>
                                    <h3>AI Doctor Studio</h3>
                                    <p>Voice and vision assisted medical guidance interface for faster symptom communication.</p>
                                </div>
                                <div>
                                    <h4>Sections</h4>
                                    <p>Home</p>
                                    <p>About</p>
                                    <p>How It Works</p>
                                    <p>FAQ</p>
                                </div>
                                <div>
                                    <h4>Contact</h4>
                                    <p>support@aidoctorstudio.local</p>
                                    <p>Mon - Sat</p>
                                    <p>9:00 AM - 7:00 PM</p>
                                </div>
                            </div>
                            <div class="small-note">For educational use only. Not a substitute for professional medical care.</div>
                        </footer>
                        """
                )


def run_local():
    demo.launch(debug=False, css=custom_css)


if __name__ == "__main__":
    run_local()

#http://127.0.0.1:7860