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
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;700&family=Fraunces:opsz,wght@9..144,600;9..144,700&display=swap');

:root {
    --bg: #f1f6fb;
    --bg-deep: #e7eef8;
    --ink: #17233d;
    --muted: #4f5f79;
    --card: #ffffff;
    --accent: #2a78d3;
    --accent-strong: #1d5dae;
    --accent-2: #0f7a80;
    --line: #d2ddeb;
    --shadow-soft: 0 12px 30px rgba(27, 31, 44, 0.1);
    --shadow-card: 0 18px 40px rgba(27, 31, 44, 0.14);
}

.gradio-container {
    font-family: 'Space Grotesk', 'Trebuchet MS', sans-serif;
    position: relative;
    background:
        radial-gradient(circle at 8% 2%, rgba(42, 120, 211, 0.18), transparent 34%),
        radial-gradient(circle at 94% 8%, rgba(15, 122, 128, 0.2), transparent 36%),
        linear-gradient(160deg, var(--bg) 10%, var(--bg-deep) 100%),
        var(--bg);
    min-height: 100vh;
    scroll-behavior: smooth;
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
    font-family: 'Fraunces', Georgia, serif;
    letter-spacing: 0.15px;
}

.app-shell {
    max-width: 1160px;
    margin: 0 auto;
    padding: 20px 18px 34px;
}

.nav-wrap {
    display: flex;
    justify-content: space-between;
    align-items: center;
    border: 1px solid rgba(210, 221, 235, 0.9);
    border-radius: 16px;
    padding: 12px 16px;
    background: rgba(255, 255, 255, 0.84);
    backdrop-filter: blur(6px);
    box-shadow: var(--shadow-soft);
    animation: float-in 450ms ease-out;
    position: sticky;
    top: 10px;
    z-index: 30;
}

.nav-links {
    display: flex;
    gap: 14px;
    align-items: center;
    color: #4c4f60;
    font-size: 0.92rem;
}

.nav-links a {
    text-decoration: none;
    color: inherit;
    font-weight: 500;
    transition: color 160ms ease, transform 160ms ease;
}

.nav-links a:hover {
    color: var(--accent-strong);
    transform: translateY(-1px);
}

.nav-chip {
    border: 1px solid rgba(42, 120, 211, 0.25);
    border-radius: 999px;
    padding: 6px 12px;
    background: linear-gradient(180deg, #f4f9ff, #e7f0ff);
    color: var(--accent-strong) !important;
    font-weight: 600;
}

.brand {
    font-weight: 800;
    letter-spacing: 0.45px;
    color: var(--ink);
    text-decoration: none;
}

.hero {
    margin-top: 18px;
    border-radius: 24px;
    padding: 34px;
    position: relative;
    overflow: hidden;
    color: #fff;
    background: linear-gradient(126deg, #1d2140, #325677 50%, #136f78 100%);
    box-shadow: 0 22px 48px rgba(26, 31, 55, 0.34);
    animation: float-in 540ms ease-out;
}

.hero::before,
.hero::after {
    content: "";
    position: absolute;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.09);
}

.hero::before {
    width: 220px;
    height: 220px;
    right: -70px;
    top: -90px;
}

.hero::after {
    width: 150px;
    height: 150px;
    left: -45px;
    bottom: -58px;
}

.hero h1 {
    margin: 0;
    font-size: clamp(2rem, 4.2vw, 2.95rem);
    line-height: 1.12;
    position: relative;
    z-index: 1;
}

.hero p {
    margin: 12px 0 0;
    color: rgba(255, 255, 255, 0.92);
    max-width: 72ch;
    position: relative;
    z-index: 1;
}

.hero-actions {
    margin-top: 18px;
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
    position: relative;
    z-index: 1;
}

.hero-btn {
    text-decoration: none;
    color: #17233d;
    background: #ffffff;
    padding: 9px 14px;
    border-radius: 999px;
    font-weight: 700;
    border: 1px solid rgba(255, 255, 255, 0.7);
}

.hero-btn.secondary {
    color: #ffffff;
    background: rgba(255, 255, 255, 0.12);
    border: 1px solid rgba(255, 255, 255, 0.34);
}

.hero-meta {
    margin-top: 16px;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
    position: relative;
    z-index: 1;
}

.kpi {
    border: 1px solid rgba(255, 255, 255, 0.3);
    border-radius: 12px;
    padding: 10px;
    background: rgba(255, 255, 255, 0.11);
}

.kpi strong {
    display: block;
    font-size: 1.04rem;
}

.kpi span {
    font-size: 0.82rem;
    opacity: 0.92;
}

.feature-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 14px;
    margin: 16px 0 14px;
}

.feature-card {
    border: 1px solid var(--line);
    background: linear-gradient(180deg, #ffffff, #f8fbff);
    border-radius: 16px;
    padding: 16px;
    box-shadow: var(--shadow-soft);
    transform: translateY(6px);
    opacity: 0;
    animation: rise 500ms ease-out forwards;
}

.feature-card:nth-child(2) {
    animation-delay: 80ms;
}

.feature-card:nth-child(3) {
    animation-delay: 150ms;
}

.feature-card h3 {
    margin: 0;
    font-size: 1.06rem;
    color: var(--ink);
}

.feature-card p {
    margin: 8px 0 0;
    color: #595d6d;
    font-size: 0.93rem;
}

.panel {
    border: 1px solid var(--line);
    border-radius: 16px;
    background: rgba(255, 255, 255, 0.92);
    padding: 16px;
    box-shadow: var(--shadow-card);
}

.panel h2 {
    margin: 0 0 10px;
    color: var(--ink);
    font-size: 1.17rem;
}

.panel .gr-button {
    border-radius: 12px !important;
    font-weight: 600;
    border: 1px solid #c8d9d2 !important;
}

.panel .gr-button-primary {
    background: linear-gradient(140deg, var(--accent), var(--accent-strong)) !important;
    color: #ffffff !important;
    border: 0 !important;
    box-shadow: 0 9px 20px rgba(42, 120, 211, 0.34);
}

.panel .gr-button-primary:hover {
    filter: brightness(1.05);
}

.panel textarea,
.panel input,
.panel .gr-textbox,
.panel .gr-audio,
.panel .gr-image {
    border-radius: 12px !important;
}

.info-grid {
    display: grid;
    grid-template-columns: 1.15fr 1fr;
    gap: 14px;
    margin-top: 16px;
}

.about-card,
.timeline-card,
.faq-card,
.trust-card,
.footer-card {
    border: 1px solid var(--line);
    border-radius: 16px;
    background: rgba(255, 255, 255, 0.92);
    padding: 16px;
    box-shadow: var(--shadow-soft);
}

.about-card h2,
.timeline-card h2,
.faq-card h2,
.trust-card h2 {
    margin: 0 0 10px;
    font-size: 1.13rem;
    color: var(--ink);
}

.about-card p,
.timeline-card p,
.faq-card p,
.trust-card p {
    margin: 0;
    color: var(--muted);
    line-height: 1.56;
}

.timeline-list {
    margin-top: 10px;
    display: grid;
    gap: 8px;
}

.timeline-item {
    border-left: 3px solid var(--accent-2);
    background: #f4f8fa;
    padding: 10px;
    border-radius: 10px;
}

.timeline-item strong {
    color: #234769;
}

.split-two {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px;
    margin-top: 14px;
}

.faq-item {
    border-top: 1px solid var(--line);
    padding-top: 12px;
    margin-top: 12px;
}

.faq-item:first-child {
    border-top: 0;
    margin-top: 0;
    padding-top: 0;
}

.faq-item h4 {
    margin: 0 0 4px;
    color: #2e3659;
    font-size: 0.99rem;
}

.footer-card {
    margin-top: 14px;
    background:
        radial-gradient(circle at 85% 10%, rgba(42, 120, 211, 0.25), transparent 30%),
        #1d2036;
    color: #d4e5e1;
}

.footer-grid {
    display: grid;
    grid-template-columns: 2fr 1fr 1fr;
    gap: 12px;
}

.footer-card h3,
.footer-card h4 {
    margin: 0 0 6px;
    color: #f8fffd;
}

.footer-card p {
    margin: 0;
    color: #bdd2cd;
}

.footer-card a {
    color: #d7ebe7;
    text-decoration: none;
}

.footer-card a:hover {
    color: #f1f8ff;
}

.small-note {
    margin-top: 12px;
    padding-top: 10px;
    border-top: 1px solid rgba(217, 235, 232, 0.22);
    font-size: 0.85rem;
    color: #90afaa;
}

.section-title {
    display: inline-block;
    padding: 6px 10px;
    border-radius: 999px;
    font-size: 0.79rem;
    font-weight: 700;
    letter-spacing: 0.25px;
    text-transform: uppercase;
    color: #1f5ea8;
    background: #e9f2ff;
    border: 1px solid #cddff7;
    margin-bottom: 10px;
}

@keyframes float-in {
    from {
        transform: translateY(8px);
        opacity: 0;
    }
    to {
        transform: translateY(0);
        opacity: 1;
    }
}

@keyframes rise {
    from {
        transform: translateY(10px);
        opacity: 0;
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

    .hero-meta {
        grid-template-columns: 1fr;
    }

    .info-grid,
    .split-two,
    .footer-grid {
        grid-template-columns: 1fr;
    }

    .nav-wrap {
        top: 6px;
    }

    .nav-links {
        gap: 10px;
        overflow-x: auto;
        white-space: nowrap;
        max-width: 70%;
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
                            <a class="brand" href="#home">AI Doctor Studio</a>
                            <div class="nav-links">
                                <a href="#home">Home</a>
                                <a href="#about">About</a>
                                <a href="#how-it-works">How It Works</a>
                                <a href="#faq">FAQ</a>
                                <a href="#contact" class="nav-chip">Contact</a>
                            </div>
                        </div>
                        """
                )

                gr.HTML(
                        """
                        <section id="home" class="hero">
                            <h1>Talk, Show, and Get Fast Medical Guidance</h1>
                            <p>
                                Upload a symptom photo, describe how you feel in your own voice, and receive a concise doctor-style response with audio playback.
                            </p>
                            <div class="hero-actions">
                                <a class="hero-btn" href="#intake">Start Symptom Check</a>
                                <a class="hero-btn secondary" href="#about">Learn More</a>
                            </div>
                            <div class="hero-meta">
                                <div class="kpi"><strong>Voice + Vision</strong><span>Dual-input symptom understanding</span></div>
                                <div class="kpi"><strong>Fast Output</strong><span>Quick transcript and doctor-style reply</span></div>
                                <div class="kpi"><strong>Audio Response</strong><span>Readable and listenable guidance</span></div>
                            </div>
                        </section>
                        """
                )

                gr.HTML(
                        """
                        <section class="feature-grid">
                            <article class="feature-card">
                                <div class="section-title">Core Signal</div>
                                <h3>Speech Intake</h3>
                                <p>Natural speech capture with automatic transcription for better symptom context.</p>
                            </article>
                            <article class="feature-card">
                                <div class="section-title">Visual Triage</div>
                                <h3>Image Reasoning</h3>
                                <p>Vision-aware triage to analyze visible signs and support differential thinking.</p>
                            </article>
                            <article class="feature-card">
                                <div class="section-title">Doctor Output</div>
                                <h3>Doctor Voice Reply</h3>
                                <p>Readable and listenable output so responses are easy to consume quickly.</p>
                            </article>
                        </section>
                        """
                )

                with gr.Row(equal_height=True, elem_id="intake"):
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
                            <article id="about" class="about-card">
                                <h2>About Us</h2>
                                <p>
                                    We are building a practical AI triage companion that helps people explain symptoms with voice and image together.
                                    Our focus is early guidance, clearer communication, and faster next-step decisions for non-emergency situations.
                                </p>
                            </article>
                            <article id="how-it-works" class="timeline-card">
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
                            <article id="faq" class="faq-card">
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

                        <footer id="contact" class="footer-card">
                            <div class="footer-grid">
                                <div>
                                    <h3>AI Doctor Studio</h3>
                                    <p>Voice and vision assisted medical guidance interface for faster symptom communication.</p>
                                </div>
                                <div>
                                    <h4>Sections</h4>
                                    <p><a href="#home">Home</a></p>
                                    <p><a href="#about">About</a></p>
                                    <p><a href="#how-it-works">How It Works</a></p>
                                    <p><a href="#faq">FAQ</a></p>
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