"""Modal deployment for the fridge-to-recipe server.

Prereqs:
    pip install modal
    modal token new
    modal secret create gemini GEMINI_API_KEY=<your-key>

Deploy:
    modal deploy modal_app.py

Modal will print a public URL. POST a multipart photo to /recipes on it.
"""

import modal

image = (
    modal.Image.debian_slim()
    .pip_install_from_requirements("requirements.txt")
    .add_local_python_source("server", "pipeline", "stages", "tools", "models")
)

app = modal.App("fridge-to-recipe")


@app.function(
    image=image,
    secrets=[modal.Secret.from_name("gemini")],
    timeout=600,
)
@modal.asgi_app()
def fastapi_app():
    from server import app as fastapi_app

    return fastapi_app
