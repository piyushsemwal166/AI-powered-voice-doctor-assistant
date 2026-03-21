from fastapi import FastAPI
import gradio as gr

from gradio_app import custom_css, demo

app = FastAPI(title="AI Doctor with Vision and Voice")
app = gr.mount_gradio_app(app, demo, path="/", app_kwargs={"docs_url": None, "redoc_url": None})
