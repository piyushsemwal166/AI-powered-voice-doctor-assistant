# if you dont use pipenv uncomment the following:
from dotenv import load_dotenv

#VoiceBot UI with Gradio
import os
import tempfile
import gradio as gr

from brain_of_the_doctor import encode_image, analyze_image_with_query
from voice_of_the_patient import record_audio, transcribe_with_groq
# from voice_of_the_doctor import text_to_speech_with_gtts, text_to_speech_with_elevenlabs
from voice_of_the_doctor import text_to_speech_with_gtts


load_dotenv(override=True)

system_prompt="""You have to act as a professional doctor, i know you are not but this is for learning purpose. 
            What's in this image?. Do you find anything wrong with it medically? 
            If you make a differential, suggest some remedies for them. Donot add any numbers or special characters in 
            your response. Your response should be in one long paragraph. Also always answer as if you are answering to a real person.
            Donot say 'In the image I see' but say 'With what I see, I think you have ....'
            Dont respond as an AI model in markdown, your answer should mimic that of an actual doctor not an AI bot, 
            Keep your answer concise (max 2 sentences). No preamble, start your answer right away please"""


def process_inputs(audio_filepath, image_filepath):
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


# Create the interface
iface = gr.Interface(
    fn=process_inputs,
    inputs=[
        gr.Audio(sources=["microphone"], type="filepath"),
        gr.Image(type="filepath")
    ],
    outputs=[
        gr.Textbox(label="Speech to Text"),
        gr.Textbox(label="Doctor's Response"),
        gr.Audio(type="filepath", label="Doctor's Voice")
    ],
    title="AI Doctor with Vision and Voice"
)

iface.launch(debug=True)

#http://127.0.0.1:7860